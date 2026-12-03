"""CORS, control de tráfico, validación de entradas, errores y documentación OpenAPI."""

import asyncio
import json

import pytest
from fastapi.testclient import TestClient

from app.api.traffic import ConcurrencyLimit, RequestGuard, SlidingWindowLimiter, client_ip
from app.config import Settings, parse_origins
from app.main import build_app
from app.services import solve_service
from tests.env import TEST_ENV, make_settings
from tests.stored_examples import EXAMPLES

PROBLEM = EXAMPLES[0]["problem"]
ORIGIN = "http://localhost:3000"


def client(**overrides) -> TestClient:
    settings = make_settings(allowed_origins=(ORIGIN,), **overrides)
    return TestClient(build_app(settings), raise_server_exceptions=False)


# Configuración


def test_origins_drop_the_trailing_slash():
    assert parse_origins("https://a.vercel.app/, http://localhost:3000") == ("https://a.vercel.app", "http://localhost:3000")


@pytest.mark.parametrize("value", ["localhost:3000", "https://a.app/ruta", "ftp://a.app"])
def test_invalid_origin_stops_the_start(value):
    with pytest.raises(ValueError, match="ALLOWED_ORIGINS"):
        parse_origins(value)


def test_env_defines_every_variable(monkeypatch):
    for name, value in TEST_ENV.items():
        monkeypatch.setenv(name, value)
    assert Settings.from_env() == make_settings()


def test_missing_variable_stops_the_start(monkeypatch):
    monkeypatch.delenv("MAX_BODY_BYTES")
    monkeypatch.delenv("TRUSTED_PROXY_HOPS")
    with pytest.raises(RuntimeError, match="MAX_BODY_BYTES, TRUSTED_PROXY_HOPS"):
        Settings.from_env()


@pytest.mark.parametrize("name", ["RATE_LIMIT_REQUESTS", "ENABLE_DOCS", "ALLOWED_ORIGINS"])
def test_empty_value_stops_the_start(monkeypatch, name):
    monkeypatch.setenv(name, "")
    with pytest.raises(ValueError, match=name):
        Settings.from_env()


def test_invalid_number_in_env_stops_the_start(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_REQUESTS", "muchas")
    with pytest.raises(ValueError, match="RATE_LIMIT_REQUESTS"):
        Settings.from_env()


def test_invalid_regex_stops_the_start(monkeypatch):
    monkeypatch.setenv("ALLOWED_ORIGIN_REGEX", "^https://(")
    with pytest.raises(ValueError, match="ALLOWED_ORIGIN_REGEX"):
        Settings.from_env()


# CORS


def test_cors_allows_the_configured_origin_and_exposes_rate_headers():
    response = client().post("/api/solve", json=PROBLEM, headers={"Origin": ORIGIN})
    assert response.headers["access-control-allow-origin"] == ORIGIN
    assert "x-ratelimit-remaining" in response.headers["access-control-expose-headers"].lower()


def test_cors_rejects_other_origins():
    response = client().options(
        "/api/solve", headers={"Origin": "https://otro.com", "Access-Control-Request-Method": "POST"}
    )
    assert "access-control-allow-origin" not in response.headers


def test_cors_regex_for_preview_deployments():
    app = client(allowed_origin_regex=r"^https://simplex-lp-.*\.vercel\.app$")
    response = app.get("/api/health", headers={"Origin": "https://simplex-lp-pr-7.vercel.app"})
    assert response.headers["access-control-allow-origin"] == "https://simplex-lp-pr-7.vercel.app"


# Tipo y tamaño del cuerpo


def test_body_must_be_json():
    response = client().post("/api/solve", content=json.dumps(PROBLEM), headers={"Content-Type": "text/plain"})
    assert response.status_code == 415
    assert "JSON" in response.json()["detail"]


def test_body_size_limit():
    response = client(max_body_bytes=1024).post("/api/solve", json={**PROBLEM, "relleno": "x" * 2000})
    assert response.status_code == 413


def test_body_size_limit_without_content_length():
    """Un cuerpo enviado por partes también se corta al pasar el tope."""
    sent: list[dict] = []
    chunks = [{"type": "http.request", "body": b"x" * 600, "more_body": True}] * 2

    async def receive():
        return chunks.pop(0)

    async def send(message):
        sent.append(message)

    async def app(scope, receive, send):
        while (await receive()).get("more_body"):
            pass

    scope = {"type": "http", "method": "POST", "path": "/api/solve", "headers": [(b"content-type", b"application/json")]}
    asyncio.run(RequestGuard(app, max_body_bytes=1000)(scope, receive, send))
    assert sent[0]["status"] == 413


# Límite de solicitudes


def test_rate_limit_returns_429_with_retry_after_and_cors():
    app = client(rate_limit_requests=2, rate_limit_window_seconds=60)
    first = app.post("/api/solve", json=PROBLEM)
    assert first.headers["x-ratelimit-limit"] == "2"
    assert first.headers["x-ratelimit-remaining"] == "1"
    app.post("/api/solve", json=PROBLEM)
    blocked = app.post("/api/solve", json=PROBLEM, headers={"Origin": ORIGIN})
    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) >= 1
    assert blocked.headers["access-control-allow-origin"] == ORIGIN
    assert "Demasiadas solicitudes" in blocked.json()["detail"]


def test_health_is_not_rate_limited():
    app = client(rate_limit_requests=1)
    assert all(app.get("/api/health").status_code == 200 for _ in range(5))


def test_sliding_window_frees_slots_as_time_passes():
    now = [0.0]
    limiter = SlidingWindowLimiter(limit=2, window=10, clock=lambda: now[0])
    assert limiter.hit("a").allowed and limiter.hit("a").allowed
    blocked = limiter.hit("a")
    assert not blocked.allowed and blocked.reset_after == 10
    assert limiter.hit("b").allowed  # Cada cliente lleva su propia cuenta.
    now[0] = 10.5
    assert limiter.hit("a").allowed


def test_client_ip_ignores_forwarded_for_unless_proxies_are_trusted():
    scope = {"client": ("10.0.0.1", 1234), "headers": [(b"x-forwarded-for", b"6.6.6.6, 200.1.2.3")]}
    assert client_ip(scope, 0) == "10.0.0.1"
    # Detrás de un proxy propio se toma la última IP: la primera la puede inventar el cliente.
    assert client_ip(scope, 1) == "200.1.2.3"


def test_concurrency_limit_answers_503_when_busy():
    async def scenario():
        release = asyncio.Event()

        async def slow_app(scope, receive, send):
            await release.wait()
            await send({"type": "http.response.start", "status": 200, "headers": []})

        limit = ConcurrencyLimit(slow_app, max_concurrent=1, paths=("/api/solve",))
        sent: list[dict] = []

        async def send(message):
            sent.append(message)

        scope = {"type": "http", "method": "POST", "path": "/api/solve"}
        first = asyncio.create_task(limit(scope, None, send))
        await asyncio.sleep(0)
        await limit(scope, None, send)
        release.set()
        await first
        return [m["status"] for m in sent if m["type"] == "http.response.start"]

    assert asyncio.run(scenario()) == [503, 200]


# Validación de entradas


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"objective": [True, 5]}, "El coeficiente de x1 en la función objetivo debe ser un número."),
        ({"objective": ["3", 5]}, "El coeficiente de x1 en la función objetivo debe ser un número."),
        ({"objective": [1e13, 5]}, "pasa del máximo permitido"),
        ({"extra": 1}, "El campo «extra» no es parte del problema."),
        ({"sense": "maximizar"}, "tiene un valor no permitido"),
    ],
)
def test_invalid_input_is_rejected_with_a_spanish_message(change, message):
    response = client().post("/api/solve", json={**PROBLEM, **change})
    assert response.status_code == 422
    assert message in response.json()["detail"]


def test_unknown_field_inside_a_constraint_is_rejected():
    problem = {**PROBLEM, "constraints": [{**PROBLEM["constraints"][0], "nombre": "x"}]}
    response = client().post("/api/solve", json=problem)
    assert response.status_code == 422


# Errores


def test_unexpected_error_returns_json_500(monkeypatch):
    def broken(problem):
        raise RuntimeError("detalle interno que no debe salir")

    monkeypatch.setattr(solve_service, "solve", broken)
    response = client().post("/api/solve", json=PROBLEM)
    assert response.status_code == 500
    assert "detalle interno" not in response.text
    assert response.json()["detail"].startswith("Error interno")


# Documentación


def test_openapi_documents_tags_and_errors():
    schema = client().get("/openapi.json").json()
    assert [tag["name"] for tag in schema["tags"]] == ["Cálculo", "Estado"]
    solve = schema["paths"]["/api/solve"]["post"]
    assert solve["tags"] == ["Cálculo"] and solve["summary"]
    assert set(solve["responses"]) >= {"200", "413", "415", "422", "429", "500", "503"}
    error_ref = solve["responses"]["422"]["content"]["application/json"]["schema"]["$ref"]
    assert error_ref.endswith("/ErrorResponse")
    assert "HTTPValidationError" not in schema["components"]["schemas"]
    assert "Retry-After" in solve["responses"]["429"]["headers"]
    assert schema["components"]["schemas"]["Problem"]["examples"]


def test_docs_can_be_disabled():
    app = client(enable_docs=False)
    assert app.get("/docs").status_code == 404
    assert app.get("/openapi.json").status_code == 404

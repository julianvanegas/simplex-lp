"""Configuración del servicio, leída de variables de entorno (ver `.env.example`).

Una variable ausente o un valor inválido detienen el arranque con un mensaje claro.
"""

import os
import re
from dataclasses import dataclass

ENV_VARS = (
    "AI_API_KEY",
    "ANALYZER_MODEL",
    "QUESTION_MODEL",
    "REASONING_EFFORT",
    "MAX_COMPLETION_TOKENS",
    "QUESTION_MAX_TOKENS",
    "AI_BASE_URL",
    "AI_TIMEOUT_SECONDS",
    "MAX_ROUNDS",
    "ALLOWED_ORIGINS",
    "ALLOWED_ORIGIN_REGEX",
    "ENABLE_DOCS",
    "RATE_LIMIT_REQUESTS",
    "RATE_LIMIT_WINDOW_SECONDS",
    "MAX_CONCURRENT_REQUESTS",
    "MAX_BODY_BYTES",
    "TRUSTED_PROXY_HOPS",
)

REASONING_EFFORTS = ("low", "medium", "high")


@dataclass(frozen=True)
class Settings:
    ai_api_key: str
    analyzer_model: str
    question_model: str
    """Modelo pequeño que redacta las preguntas e interpreta las respuestas. Vacío: solo plantillas."""
    reasoning_effort: str
    max_completion_tokens: int
    question_max_tokens: int
    ai_base_url: str
    """API compatible con OpenAI a la que se llaman los modelos."""
    ai_timeout_seconds: float
    max_rounds: int
    """Veces que el usuario puede responder antes de entregar la plantilla incompleta."""
    allowed_origins: tuple[str, ...]
    allowed_origin_regex: str | None
    enable_docs: bool
    rate_limit_requests: int
    """Solicitudes a los modelos permitidas por cliente en cada ventana (cada una gasta cuota de Groq)."""
    rate_limit_window_seconds: int
    max_concurrent_requests: int
    """Solicitudes simultáneas a los modelos; las que pasen de aquí reciben 503 en vez de hacer cola."""
    max_body_bytes: int
    trusted_proxy_hops: int
    """Proxies inversos propios delante del servicio. 0: se usa la IP de la conexión."""

    @classmethod
    def from_env(cls) -> "Settings":
        require_env(ENV_VARS)
        return cls(
            ai_api_key=parse_text("AI_API_KEY"),
            analyzer_model=parse_text("ANALYZER_MODEL"),
            question_model=os.environ["QUESTION_MODEL"].strip(),
            reasoning_effort=parse_choice("REASONING_EFFORT", REASONING_EFFORTS),
            max_completion_tokens=parse_int("MAX_COMPLETION_TOKENS", minimum=1),
            question_max_tokens=parse_int("QUESTION_MAX_TOKENS", minimum=1),
            ai_base_url=parse_url("AI_BASE_URL"),
            ai_timeout_seconds=parse_float("AI_TIMEOUT_SECONDS", minimum=1),
            max_rounds=parse_int("MAX_ROUNDS", minimum=1),
            allowed_origins=parse_origins(os.environ["ALLOWED_ORIGINS"]),
            allowed_origin_regex=parse_regex(os.environ["ALLOWED_ORIGIN_REGEX"]),
            enable_docs=parse_bool("ENABLE_DOCS"),
            rate_limit_requests=parse_int("RATE_LIMIT_REQUESTS", minimum=1),
            rate_limit_window_seconds=parse_int("RATE_LIMIT_WINDOW_SECONDS", minimum=1),
            max_concurrent_requests=parse_int("MAX_CONCURRENT_REQUESTS", minimum=1),
            max_body_bytes=parse_int("MAX_BODY_BYTES", minimum=1024),
            trusted_proxy_hops=parse_int("TRUSTED_PROXY_HOPS", minimum=0),
        )


def require_env(names: tuple[str, ...]) -> None:
    """Todas las variables deben estar definidas, aunque alguna admita el valor vacío."""
    missing = [name for name in names if name not in os.environ]
    if missing:
        raise RuntimeError(f"Faltan variables de entorno: {', '.join(missing)}.")


def parse_text(name: str) -> str:
    value = os.environ[name].strip()
    if not value:
        raise ValueError(f"{name} no puede estar vacía.")
    return value


def parse_url(name: str) -> str:
    value = parse_text(name).rstrip("/")
    if not re.fullmatch(r"https?://[^\s]+", value):
        raise ValueError(f"{name} debe ser una URL http o https, no {value!r}.")
    return value


def parse_float(name: str, *, minimum: float) -> float:
    raw = os.environ[name].strip()
    try:
        value = float(raw)
    except ValueError as error:
        raise ValueError(f"{name} debe ser un número, no {raw!r}.") from error
    if value < minimum:
        raise ValueError(f"{name} debe ser al menos {minimum:g}.")
    return value


def parse_choice(name: str, options: tuple[str, ...]) -> str:
    value = os.environ[name].strip().lower()
    if value not in options:
        raise ValueError(f"{name} debe ser {', '.join(options[:-1])} o {options[-1]}, no {value!r}.")
    return value


def parse_origins(value: str) -> tuple[str, ...]:
    """Lista separada por comas. Un origen no lleva ruta ni barra final: se quita para que coincida."""
    origins = tuple(origin.strip().rstrip("/") for origin in value.split(",") if origin.strip())
    if not origins:
        raise ValueError("ALLOWED_ORIGINS debe tener al menos un origen.")
    for origin in origins:
        if origin != "*" and not re.fullmatch(r"https?://[^/\s]+", origin):
            raise ValueError(f"ALLOWED_ORIGINS tiene un origen inválido: {origin!r} (se espera https://dominio).")
    return origins


def parse_regex(value: str) -> str | None:
    """Vacío: sin orígenes variables."""
    value = value.strip()
    if not value:
        return None
    try:
        re.compile(value)
    except re.error as error:
        raise ValueError(f"ALLOWED_ORIGIN_REGEX no es una expresión regular válida: {error}") from error
    return value


def parse_int(name: str, *, minimum: int) -> int:
    raw = os.environ[name].strip()
    try:
        value = int(raw)
    except ValueError as error:
        raise ValueError(f"{name} debe ser un número entero, no {raw!r}.") from error
    if value < minimum:
        raise ValueError(f"{name} debe ser al menos {minimum}.")
    return value


def parse_bool(name: str) -> bool:
    raw = os.environ[name].strip().lower()
    if raw in ("1", "true", "yes", "si", "sí"):
        return True
    if raw in ("0", "false", "no"):
        return False
    raise ValueError(f"{name} debe ser true o false, no {raw!r}.")

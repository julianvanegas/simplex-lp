"""Textos de la documentación OpenAPI (Swagger en `/docs`, ReDoc en `/redoc`)."""

from __future__ import annotations

from typing import Any

from ..schemas import ErrorResponse
from .errors import SOLVE_FAILED

DESCRIPTION = """
Resuelve problemas de programación lineal por la Gran M y por el simplex revisado,
con aritmética exacta.

Los valores exactos van como texto racional (`"2/5"`); los que llevan M, como
`{"c": "3", "m": "-2"}`, que se lee 3 − 2M.
"""

TAGS = [
    {"name": "Cálculo", "description": "Resolución por la Gran M y por el simplex revisado."},
    {"name": "Estado", "description": "Disponibilidad del servicio."},
]


def error(description: str, example: str, headers: dict[str, str] | None = None, **extra: Any) -> dict[str, Any]:
    """Respuesta de error documentada con el esquema común y un ejemplo."""
    response: dict[str, Any] = {
        "model": ErrorResponse,
        "description": description,
        "content": {"application/json": {"example": {"detail": example, **extra}}},
    }
    if headers:
        response["headers"] = header_docs(headers)
    return response


def header_docs(headers: dict[str, str]) -> dict[str, Any]:
    return {name: {"description": text, "schema": {"type": "string"}} for name, text in headers.items()}


RATE_HEADERS = {
    "X-RateLimit-Limit": "Solicitudes permitidas por ventana.",
    "X-RateLimit-Remaining": "Solicitudes que quedan en la ventana actual.",
    "X-RateLimit-Reset": "Segundos hasta que se libera un cupo.",
}

SOLVE_RESPONSES: dict[int | str, dict[str, Any]] = {
    200: {"headers": header_docs(RATE_HEADERS)},
    413: error("El cuerpo pasa de `MAX_BODY_BYTES`.", "La solicitud es demasiado grande."),
    415: error("El cuerpo no se envió como JSON.", "La solicitud debe enviarse en formato JSON."),
    422: error(
        "El problema no es válido: dimensiones, números o campos. `detail` dice dónde está el primer error.",
        "La restricción 2 tiene 3 coeficientes, pero la función objetivo tiene 2 variables.",
        errors=["La restricción 2 tiene 3 coeficientes, pero la función objetivo tiene 2 variables."],
    ),
    429: error(
        "Se pasó el límite de solicitudes del cliente.",
        "Demasiadas solicitudes. Intenta de nuevo en 12 segundos.",
        {"Retry-After": "Segundos que hay que esperar.", **RATE_HEADERS},
    ),
    500: error(
        "Fallaron los dos métodos, o hubo otro error inesperado del motor de cálculo.",
        SOLVE_FAILED,
    ),
    503: error(
        "Hay demasiados cálculos en curso (`MAX_CONCURRENT_REQUESTS`).",
        "El servidor está ocupado. Intenta de nuevo en unos segundos.",
        {"Retry-After": "Segundos que hay que esperar."},
    ),
}

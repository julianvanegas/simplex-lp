"""Textos de la documentación OpenAPI (Swagger en `/docs`, ReDoc en `/redoc`)."""

from typing import Any

from .schemas import ErrorResponse

DESCRIPTION = """
Asiste al usuario con el planteamiento de un problema de programación lineal en lenguaje natural.
"""

TAGS = [
    {"name": "Formulación", "description": "Planteamiento del problema a partir del enunciado en lenguaje natural."},
    {"name": "Estado", "description": "Disponibilidad del servicio."},
]

RATE_HEADERS = {
    "X-RateLimit-Limit": "Solicitudes permitidas por ventana.",
    "X-RateLimit-Remaining": "Solicitudes que quedan en la ventana actual.",
    "X-RateLimit-Reset": "Segundos hasta que se libera un cupo.",
}


def header_docs(headers: dict[str, str]) -> dict[str, Any]:
    return {name: {"description": text, "schema": {"type": "string"}} for name, text in headers.items()}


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


MODEL_RESPONSES: dict[int | str, dict[str, Any]] = {
    200: {"headers": header_docs(RATE_HEADERS)},
    413: error("El cuerpo pasa de `MAX_BODY_BYTES`.", "La solicitud es demasiado grande."),
    415: error("El cuerpo no se envió como JSON.", "La solicitud debe enviarse en formato JSON."),
    422: error(
        "La petición no es válida (campos, largos o formato) o el modelo no logró armar una plantilla válida.",
        "El texto del problema es demasiado corto (mínimo 10 caracteres).",
        errors=["El texto del problema es demasiado corto (mínimo 10 caracteres)."],
    ),
    429: error(
        "Se pasó el límite de solicitudes del cliente, o se agotó la cuota del proveedor del modelo.",
        "Demasiadas solicitudes. Intenta de nuevo en 30 segundos.",
        {"Retry-After": "Segundos que hay que esperar (si se conoce).", **RATE_HEADERS},
    ),
    500: error("Error inesperado del servicio.", "Error interno del Asistente IA. Intenta de nuevo."),
    503: error(
        "El modelo no responde, o hay demasiadas solicitudes en curso (`MAX_CONCURRENT_REQUESTS`).",
        "El modelo no está disponible en este momento.",
        {"Retry-After": "Segundos que hay que esperar (solo cuando el servicio está ocupado)."},
    ),
}

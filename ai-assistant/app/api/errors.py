"""Traduce los errores de las capas internas a respuestas HTTP `{"detail": ...}` en español."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from ..application.ports import ModelUnavailable, QuotaExceeded
from ..domain.errors import IncompleteTemplate, InvalidTemplate

logger = logging.getLogger(__name__)

FIELD_NAMES = {
    "problem": "el texto del problema",
    "language": "el idioma",
    "template": "la plantilla",
    "answers": "las respuestas",
    "round": "el número de ronda",
    "id": "el identificador de la pregunta",
    "value": "la respuesta",
    "question": "la pregunta",
    "variables": "las variables",
    "variable": "el nombre de la variable",
    "objective": "la función objetivo",
    "constraints": "las restricciones",
    "sense": "el sentido (max o min)",
    "relation": "el tipo de restricción",
    "left": "el lado izquierdo",
    "right": "el lado derecho",
}


def describe_location(loc: tuple) -> str:
    """('body', 'answers', 0, 'value') → 'las respuestas › #1 › la respuesta'."""
    parts = [p for p in loc if p != "body"]
    if not parts:
        return "la petición"
    names = [FIELD_NAMES.get(p, str(p)) if isinstance(p, str) else f"#{p + 1}" for p in parts]
    return " › ".join(names)


def translate_error(error: dict) -> str:
    kind = error["type"]
    ctx = error.get("ctx") or {}
    if kind in ("too_long", "too_short") and isinstance(error.get("input"), str):
        # Los textos se miden después de limpiarlos, y Pydantic informa ese largo de forma genérica.
        kind = "string_" + kind
    where = describe_location(tuple(error["loc"]))
    capital = where[0].upper() + where[1:]
    messages = {
        "missing": f"Falta {where}.",
        "extra_forbidden": f"El campo «{error['loc'][-1]}» no se acepta aquí.",
        "string_too_short": f"{capital} es demasiado corto (mínimo {ctx.get('min_length')} caracteres).",
        "string_too_long": f"{capital} es demasiado largo (máximo {ctx.get('max_length')} caracteres).",
        "too_long": f"{capital} tiene demasiados elementos (máximo {ctx.get('max_length')}).",
        "too_short": f"{capital} tiene muy pocos elementos (mínimo {ctx.get('min_length')}).",
        "string_pattern_mismatch": f"{capital} no tiene un formato válido.",
        "literal_error": f"{capital} tiene un valor no permitido.",
        "json_invalid": "El cuerpo de la petición no es un JSON válido.",
        "greater_than_equal": f"{capital} es demasiado pequeño.",
        "less_than_equal": f"{capital} es demasiado grande.",
    }
    if kind in messages:
        return messages[kind]
    if kind in ("float_type", "float_parsing", "finite_number", "int_type", "int_parsing"):
        return f"{capital} debe ser un número."
    if kind in ("string_type", "list_type", "model_type", "model_attributes_type", "dict_type"):
        return f"{capital} no tiene el formato esperado."
    return f"{capital}: dato no válido."


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, error: RequestValidationError) -> JSONResponse:
        messages = list(dict.fromkeys(translate_error(e) for e in error.errors()))
        return JSONResponse(status_code=422, content={"detail": messages[0], "errors": messages})

    @app.exception_handler(InvalidTemplate)
    async def invalid_template(_: Request, error: InvalidTemplate) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(error)})

    @app.exception_handler(IncompleteTemplate)
    async def incomplete_template(_: Request, error: IncompleteTemplate) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(error)})

    @app.exception_handler(QuotaExceeded)
    async def quota_exceeded(_: Request, error: QuotaExceeded) -> JSONResponse:
        headers = {"Retry-After": str(error.retry_after)} if error.retry_after else None
        return JSONResponse(status_code=429, headers=headers,
                            content={"detail": "Se agotó la cuota del modelo. Intenta de nuevo más tarde."})

    @app.exception_handler(ModelUnavailable)
    async def model_unavailable(_: Request, error: ModelUnavailable) -> JSONResponse:
        return JSONResponse(status_code=503, content={"detail": "El modelo no está disponible en este momento."})

    @app.exception_handler(Exception)
    async def internal_error(request: Request, _: Exception) -> JSONResponse:
        """Un error inesperado se registra completo y al cliente solo le llega un mensaje genérico."""
        logger.exception("Error no controlado en %s %s", request.method, request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Error interno del Asistente IA. Intenta de nuevo."})

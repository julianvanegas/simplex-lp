"""Errores traducidos a respuestas `{"detail": ...}` con mensajes en español."""

from __future__ import annotations

import logging

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

FIELD_NAMES = {
    "sense": "el sentido de la optimización (max o min)",
    "objective": "la función objetivo",
    "constraints": "las restricciones",
    "coefficients": "los coeficientes",
    "relation": "el tipo de restricción",
    "rhs": "el lado derecho",
}


def describe_location(loc: tuple) -> str:
    """Convierte ('body', 'constraints', 1, 'rhs') en 'el lado derecho de la restricción 2'."""
    parts = [p for p in loc if p != "body"]
    if not parts:
        return "el problema"
    if parts[0] == "objective" and len(parts) > 1 and isinstance(parts[1], int):
        return f"el coeficiente de x{parts[1] + 1} en la función objetivo"
    if parts[0] == "constraints" and len(parts) > 1 and isinstance(parts[1], int):
        where = f"la restricción {parts[1] + 1}"
        if len(parts) > 3 and parts[2] == "coefficients" and isinstance(parts[3], int):
            return f"el coeficiente de x{parts[3] + 1} en {where}"
        if len(parts) > 2:
            return f"{FIELD_NAMES.get(parts[2], parts[2])} de {where}"
        return where
    return FIELD_NAMES.get(parts[-1], str(parts[-1]))


def translate_error(error: dict) -> str:
    kind = error["type"]
    where = describe_location(tuple(error["loc"]))
    if kind == "value_error":
        return str(error["msg"]).removeprefix("Value error, ")
    if kind == "missing":
        return f"Falta {where}."
    if kind == "extra_forbidden":
        return f"El campo «{error['loc'][-1]}» no es parte del problema."
    if kind in ("float_parsing", "float_type", "finite_number", "int_type", "int_parsing"):
        return f"{where[0].upper()}{where[1:]} debe ser un número."
    if kind == "literal_error":
        return f"{where[0].upper()}{where[1:]} tiene un valor no permitido."
    if kind in ("list_type", "model_type", "model_attributes_type", "dict_type"):
        return f"{where[0].upper()}{where[1:]} no tiene el formato esperado."
    if kind == "json_invalid":
        return "El cuerpo de la petición no es un JSON válido."
    return f"{where[0].upper()}{where[1:]}: dato no válido."


async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    messages = list(dict.fromkeys(translate_error(e) for e in exc.errors()))
    return JSONResponse(status_code=422, content={"detail": messages[0], "errors": messages})


async def internal_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Un error inesperado se registra completo y al cliente solo le llega un mensaje genérico."""
    logging.getLogger(__name__).exception("Error no controlado en %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500, content={"detail": "Error interno del servidor. Intenta con otro problema o más tarde."}
    )


SOLVE_FAILED = "Fallaron los dos métodos, la Gran M y el simplex revisado. Intenta con otro problema o más tarde."


async def solve_failed_handler(request: Request, exc: Exception) -> JSONResponse:
    """Ninguno de los dos métodos resolvió el problema; el detalle de cada falla ya quedó en el registro."""
    return JSONResponse(status_code=500, content={"detail": SOLVE_FAILED})

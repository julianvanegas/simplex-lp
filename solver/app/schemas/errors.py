"""Respuestas de error y de estado del servicio."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    """Forma de todas las respuestas de error de la API."""

    detail: str = Field(description="Mensaje en español, listo para mostrar al usuario.")
    errors: list[str] | None = Field(
        default=None, description="Solo en 422: todos los problemas encontrados, sin repetir; `detail` es el primero."
    )


class HealthResponse(BaseModel):
    """Estado del servicio."""

    status: Literal["ok"] = Field(default="ok", description="Siempre `ok` si el servicio responde.")

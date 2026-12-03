"""Puertos: lo que la aplicación necesita del exterior, sin saber quién lo provee."""

from typing import Protocol


class LanguageModel(Protocol):
    def complete_json(self, system: str, user: str, schema: dict) -> dict:
        """Devuelve un objeto JSON que cumple `schema`."""
        ...


class ModelError(RuntimeError):
    """El modelo no pudo responder."""


class ModelUnavailable(ModelError):
    """El proveedor no responde o devolvió algo inválido."""


class QuotaExceeded(ModelError):
    """Se agotó la cuota del proveedor."""

    def __init__(self, retry_after: int | None = None):
        super().__init__("Se agotó la cuota del modelo.")
        self.retry_after = retry_after

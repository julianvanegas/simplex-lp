"""Errores del dominio."""


class InvalidTemplate(ValueError):
    """La plantilla no tiene una estructura válida."""


class IncompleteTemplate(ValueError):
    """La plantilla todavía tiene datos faltantes."""

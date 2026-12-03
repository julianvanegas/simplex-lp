"""Base de los modelos del contrato de la API.

Estos modelos son la fuente del contrato: de ellos sale el esquema publicado en
`/openapi.json`. En Python los campos se escriben en snake_case (`min_to_max`) y en
el JSON salen en camelCase (`minToMax`).

- Los valores exactos (`Rational`) son texto: "2/5", "-3", "0". El dominio calcula
  con fracciones y `mappers/values.py` las convierte a texto al final.
- Los campos sin valor por defecto son obligatorios aunque valgan None. Los que
  tienen valor por defecto (por ejemplo `first_optimal`) son opcionales y se omiten
  del JSON si no se asignan.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints
from pydantic.alias_generators import to_camel

Rational = Annotated[str, StringConstraints(pattern=r"^-?\d+(/\d+)?$")]
"""Racional exacto en texto: "2/5", "-3", "0"."""


class ContractModel(BaseModel):
    # Los docstrings de cada campo salen como su descripción en Swagger (`/docs`).
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, use_attribute_docstrings=True)


class BigMValue(ContractModel):
    """Valor de la forma c + m·M, con M simbólica; por ejemplo, 3 − 2M es `{"c": "3", "m": "-2"}`."""

    c: Rational
    """Parte constante."""
    m: Rational
    """Coeficiente de M."""

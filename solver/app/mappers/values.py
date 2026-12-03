"""Valores exactos del dominio escritos como texto del contrato."""

from __future__ import annotations

from fractions import Fraction

from ..domain.rational import BigM, require_exact
from ..schemas import BigMValue


def to_text(value: int | Fraction) -> str:
    """Escribe el valor como pide el contrato: "2/5", "-3", "0"."""
    require_exact(value)
    return str(Fraction(value))


def optional_text(value: Fraction | None) -> str | None:
    return None if value is None else to_text(value)


def big_m_value(value: BigM) -> BigMValue:
    """Valor del contrato: {"c": "2/5", "m": "-11/10"}."""
    return BigMValue(c=to_text(value.c), m=to_text(value.m))

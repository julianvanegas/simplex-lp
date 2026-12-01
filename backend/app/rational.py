"""Aritmética exacta del motor: fracciones y valores con la M simbólica.

Ningún cálculo usa float. Los números del problema llegan como float desde el
JSON y `to_fraction` los convierte una sola vez, al entrar al motor.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from functools import total_ordering

from .models import BigMValue


def to_fraction(value: int | float | str | Fraction) -> Fraction:
    """Convierte un dato del problema en fracción exacta.

    Un float pasa primero por su texto decimal: `Fraction(0.1)` daría el error
    binario 3602879701896397/36028797018963968, y `Fraction("0.1")` da 1/10.
    """
    if isinstance(value, float):
        value = str(value)
    return Fraction(value)


def to_text(value: int | Fraction) -> str:
    """Escribe el valor como pide el contrato: "2/5", "-3", "0"."""
    _require_exact(value)
    return str(Fraction(value))


def _require_exact(value: object) -> None:
    """Impide que un float entre por accidente a un cálculo."""
    if not isinstance(value, (int, Fraction)):
        raise TypeError(f"Se esperaba un entero o una fracción, no {type(value).__name__}.")


@total_ordering
@dataclass(frozen=True, eq=False)
class BigM:
    """Valor c + m·M, donde M es un símbolo positivo tan grande como se quiera.

    Se puede operar y comparar con enteros y fracciones, que equivalen a m = 0.
    Es inmutable: cada operación devuelve un valor nuevo.
    """

    c: Fraction = Fraction(0)
    m: Fraction = Fraction(0)

    def __post_init__(self) -> None:
        _require_exact(self.c)
        _require_exact(self.m)
        # La clase es inmutable (frozen), por eso se asigna con object.__setattr__.
        object.__setattr__(self, "c", Fraction(self.c))
        object.__setattr__(self, "m", Fraction(self.m))

    # ------------------------------------------------------------ operaciones

    def __add__(self, other: BigM | int | Fraction) -> BigM:
        other = _as_big_m(other)
        if other is None:
            return NotImplemented
        return BigM(self.c + other.c, self.m + other.m)

    __radd__ = __add__

    def __neg__(self) -> BigM:
        return BigM(-self.c, -self.m)

    def __sub__(self, other: BigM | int | Fraction) -> BigM:
        other = _as_big_m(other)
        if other is None:
            return NotImplemented
        return BigM(self.c - other.c, self.m - other.m)

    def __rsub__(self, other: int | Fraction) -> BigM:
        return -self + other

    def __mul__(self, factor: int | Fraction) -> BigM:
        """Multiplica por un número. M·M no aparece en el método, así que no se admite."""
        if not isinstance(factor, (int, Fraction)):
            return NotImplemented
        return BigM(self.c * factor, self.m * factor)

    __rmul__ = __mul__

    # ------------------------------------------------------------ comparación

    def __eq__(self, other: object) -> bool:
        other = _as_big_m(other)
        if other is None:
            return NotImplemented
        return (self.m, self.c) == (other.m, other.c)

    def __lt__(self, other: BigM | int | Fraction) -> bool:
        """Compara primero m (manda la M) y, si empata, c."""
        other = _as_big_m(other)
        if other is None:
            return NotImplemented
        return (self.m, self.c) < (other.m, other.c)

    def __hash__(self) -> int:
        # Sin M es igual a la fracción c, así que debe tener su mismo hash.
        return hash(self.c) if self.m == 0 else hash((self.c, self.m))

    # ------------------------------------------------------------ salida

    def to_model(self) -> BigMValue:
        """Valor del contrato: {"c": "2/5", "m": "-11/10"}."""
        return BigMValue(c=to_text(self.c), m=to_text(self.m))


def _as_big_m(value: object) -> BigM | None:
    """Lleva el valor a BigM, o devuelve None si no es un valor exacto."""
    if isinstance(value, BigM):
        return value
    if isinstance(value, (int, Fraction)):
        return BigM(Fraction(value))
    return None
